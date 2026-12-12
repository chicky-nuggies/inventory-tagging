import { useMutation } from '@tanstack/react-query'
import { api } from '../../api/client'

export function useAnalyzeVideo() {
  return useMutation({
    mutationFn: async (video: File) => {
      const { data, error } = await api.POST('/captures', {
        // openapi-typescript types a binary field as string, so the File is
        // cast here and bodySerializer below builds the real FormData.
        body: { video: video as unknown as string },
        bodySerializer: (body) => {
          const formData = new FormData()
          formData.append('video', body.video as unknown as File)
          return formData
        },
      })
      if (error) throw new Error('Video analysis failed. Please try again.')
      return data
    },
  })
}
